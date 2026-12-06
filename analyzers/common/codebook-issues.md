# Codebook issues, defects and front-end requests (shared engine, spec version 2)

Engine **2.0.0+2026-12-06.fa4ee22d8619** (frozen for the main study; README "Frozen version"). Sections H-K are the
repair round for spec v2; sections A-G below are the v1 history, kept unchanged.

## H. Spec v2 implementation instructions (CHANGELOG v2 §7) and how the engine implements them

| # | Instruction | Status |
|---|---|---|
| 1 | Site status R-STATUS-1..5 | **Done** (`engine/v2.py` `StatusDecider`): type first (tables, `defines`, generic constraint, `tuple`), then same-value uses (front end `sequence_uses` plus the engine's own reading of for-each iteration, integer subscripts and sequence-only calls in the candidate facts of the function, and the candidate's own syntax), then exclusions; `undetermined` with `status_basis` (`declaration_not_read` only below P3) and `status_checked` (front end `searched` + `tables`); `not_site` candidates are not written (counted under `R-STATUS-2` in the run summary). E-DECL: `stage.decl` origin `repo` -> R-EXCL-7a, unlisted `third_party`/`dependency` -> R-EXCL-11 (a chain or loop that only consumes such a call's result continues with an opaque value) |
| 2 | Access classes, `args.k`/`from_end` | **Done** (`access_class` by the R-ACCESS table; kind_family `access` only for one stage with at most one distinct input) |
| 3 | R-LOOP-4 | **Done**: size query / local from the size; `size ÷ k` only in a jointly indexing nest; creation length (fact `binding.init.length` vs bound `tokens`, normalised); lockstep partner end; everything else a prefix |
| 4 | Slices R-UNIT-2/9 | **Done** for the binding and standalone slices (`slice` access with `lo`/`hi`, `view`/`lazy_escape`/`materialize`, no merge); whole-range slices are R-CANON-0 identities (R-EXCL-12). The later uses get class `slice_view` only when the front end types the local |
| 5 | Raw views | **Done**: consumption `position`, no R-RESULT; **left**: implicit conversions (fact `implicit_conversion` is defined in IR 2 but not read yet) |
| 6 | Order principle | **Partly**: O3 (`none` for sources read at computed positions, access sites), O6 `args.unordered` rows; **left**: O2 same-index test for broadcasts, O5 additions (`split`/`trim`/`back` as a later pipeline stage) |
| 7 | Retraversal P1-P5 | **Done**: only library/loop/recursion sites and input/inout sources; `retraversal_with` on every traversal site; P4 `rerun` for body sites of a loop over parameters/fields/globals (locals defined outside the body are not recognised: no fact) |
| 8 | Continuation | **Done** from ivar `continues` (`continues` field, no `multi`/`equality`, not grouped); received integer offsets are offsets (E-RECEIVEDPOS) |
| 9 | Loop variables | **Partly**: secondary cursors (`secondary`), for-each element/indirect subscripts of other sources, worklist/draining/re-sliced calls attached to the loop, sink rule unchanged; **left**: substitution from `locals`, CartesianIndex destructuring (facts defined) |
| 10 | Generic context | **Partly**: converting stages start concrete sources (v1 behaviour); **left**: an explicit element-only test (works today only because front ends mark `generic_param` on the sequence type) |
| 11 | Exclusions | **Done**: R-EXCL-7 (a, b), R-EXCL-11, R-EXCL-12, R-EXCL-8 (counting `for_each`/for-each over integer ranges; position passed with the source -> loop escapes), R-EXCL-1 (key-range erase via collisions, bulk insertion `set_algebra`), R-EXCL-2 (`r[]`), R-EXCL-3 boundary, R-EXCL-4 (`tuple` facts); **left**: R-EXCL-5 parsing/interpolation, R-EXCL-9 linear algebra |
| 12 | Escapes | **Done** for loops (mode kept), non-evaluating macros (table list); escaping lazy reverse keeps finite (unchanged v1 behaviour) |
| 13 | Strings | **Done**: pattern sources, regex haystack only, R-CANON-1 never maps a substring search to `contains`, `contains` with a string pattern on a string -> `search_subseq` (E-SCOPETEXT), trim/replace/case-mapping rows, concat/append rows |
| 14 | Exits | **Done**: `assert`/`panic`/`abort` are body statements, not exits |
| 15 | Mutation | **Partly**: writes through reference elements (`through` + `element_is_reference`); **left**: mutating member calls by declaration (`decl.mutating` defined, not read) |
| 16 | Canonical forms | **Partly**: -0 (whole-range), -1, -2 (two statements), -5 (only for reorderings), -7 (two constant bounds), -12 (writes, `nth(0)`, named constants, Julia 1-based), -14 (`is_empty` from `zero_test`, new size rows), -15 rows; **left**: -11 Option `flat_map`, -16..-19, -23 (except copy into a destination iterator) |
| 17 | R-OP rows | **Done**: back by provided direction, insert/erase at the back `finite`, resize, find with a set, trim, eager replace, merge kinds (difference/includes), set_algebra bulk, copy order/stream sinks, flatten inner `sequenced`, standalone slice |
| 18 | Sizes and units | **Done**: R-UNIT-5 guards and last-element tests (facts `guard`, `last_element_test`), size locals into several sites; R-UNIT-10 (`*` with an index), R-UNIT-11 (stage syntax `pattern`); **left**: R-UNIT-12 |
| 19 | Axis rules | **Partly**: R-DIR-5, R-DIR-6, R-ACC-5, R-ZIP-REV (descending lockstep), R-SIZE-1 (provided infinite); **left**: R-ACC-6, R-LOOP-3a (modulo is a jump via R-ACC-5), R-DISJ order, R-PASS-4a, R-PAR list beyond the table markers |
| 20 | Recursion, idioms | **Done**: R-REC finite only without a data exit (`recursion.exits`), recursion idioms compare/find/any_all, `map`/`filter` for secondary-cursor writes |
| 21 | Element, materialize | **Left** |
| 22 | Language and files | **Done**: R-LANG per file (`.h` rule from `cpp_only_token` and `repo_has_c_files`), files outside the population not analysed, one `file` record per file fact and per file holding candidates |
| 23 | Context | **Done**: case-insensitive roles, `.playground`, `Samples`; vendor `contrib`/`3rdparty`/`extlibs`/versioned dirs; `Generated by <tool>`; `context.conditional`; macro lists (Julia unlisted external macros `undetermined`, expansion-time code `macro: none`) |
| 24 | `schema_version: "2"`, major version | **Done** (2.0.0) |

Tables (T1-T10): **done** in `spec/tables/make_tables.py` (section "spec v2 rows", status U): T1 Qt, Eigen, Boost, LLVM,
Poco, RmlUi, Rust smallvec/tinyvec/arrayvec/IndexMap/bytes/ndarray/DashMap/serde_json/channels, Swift Collections and
Foundation, Julia StaticArrays/DataStructures/SparseArrays/GeometryBasics; T2 non-sequence rows; T3 ISO C list
(`iso_c_functions`); T4 macro lists; T5 classes `raw_buffer`, `float_range`, `sparse_array`; T6 infinite and channel
sources; T7 `as_bytes` return (the byte-view selection of `len()` is **left**); T8 operation rows; T9 `unordered`;
T10 kept (`char*` is `string`). Not covered: ROS message fields, futures `stream::iter`/`StreamExt`, OffsetArrays
`firstindex`, `Core.CodeInfo` (the `field_types`/`globals` keys are in the Julia table but the engine does not read
them: front ends should type these values).

## I. Defects of the pilot root-cause analyses (engine and tables)

Regression tests: `tests/run_regressions.py` (20 cases built from the real stored pilot facts of the case,
`tests/regressions/v2/`, extracted with `tests/extract_case.py`; all pass). "FE" = the engine/table side is fixed but
the stored pilot facts do not contain the candidate or fact, so it takes effect when the front end emits it.

| Defect | Status | Test / note |
|---|---|---|
| C++ E-DECL (also Rust) | fixed | oracle I147, I148 (no stored P3 case extracted) |
| C++ E-UNQUAL | fixed | `cpp_T414dc87d8e7f` |
| C++ E-LOOPKEYED | fixed | `cpp_T462231989995` |
| C++ E-RETRAV (also Rust) | fixed | `cpp_T39e50e776fae` (write-only element loop is a sink) |
| C++ E-CANON12W, E-ATLIT | fixed | `cpp_T0705dcaee7db`, `cpp_T6547a6dcf53b` |
| C++ E-SLICE (also Rust) | fixed | `cpp_T423bf66f2a4a`, `rust_Tfec7b724381e` |
| C++ E-RECEIVEDPOS | fixed for offsets; the case's cursor continuation is superseded by R-PASS-3a (needs FE fact `continues`) | oracle I130 |
| C++ E-USERDEF (also Rust) | fixed (needs FE `types[].defines`) | oracle I159 |
| C++ E-UNIT5 | partly (guards, last-element tests, size locals); size of a non-source chained as a stage left | oracle I135, I197, I198 |
| C++ E-NESTROW, E-NEST, E-RWREV, E-CANON-MISC | left (no time in this round) | |
| C++ E-PTR | left (front-end type of pointers to containers) | |
| C++ T-OPS-CPP | fixed rows (next/prev/prior/advance, `*` with an index, compare, find_first_of family, `+=`, `+`, append); FE | `cpp_T181a96a13c45` has no candidate in the stored facts |
| C++ T-QT, T-EIGEN, non-sequence list | fixed | `cpp_T1ca791893ba2` (P2: receiver type not reported -> `undetermined`) |
| C++ T-CHARPTR | left by decision T10 | |
| Rust E-RUSTIDX | fixed | `rust_T05a93e6f9e22` |
| Rust E-CANON5 (~720 collect sites lost at P2) | fixed | `rust_T2a2b548b5ae9` |
| Rust E-SCOPETEXT | fixed | `rust_T03714429f7eb` |
| Rust E-EXCL8RANGE | fixed | `rust_T63878c2245d0` |
| Rust E-SETDIFF | fixed (row; a sequence argument reported as `position` is read as a value) | `rust_Tc388b84175b6` |
| Rust E-ANCHORTAIL, E-BODYSRC, E-ELEMARG | left | |
| Rust T-RUSTLIB, T-ARITY | fixed | `rust_T1b32de49b7d4`, `rust_T085c0be6625a` (Cell type not in facts -> undetermined) |
| Rust T-3P | partly (`buffer_unordered`); evmap `map_into` left (unlisted -> R-EXCL-11 at P3/F) | |
| Rust C-FULLSLICE, C-ASSERTEXIT (codebook, engine side) | implemented | `rust_T83df15b3dbd8`, `rust_Tea26ebfc1e9f` |
| Swift FE-literal-subscript (table backstop) | fixed in the engine (a `literal` argument of a subscript is an index) | |
| Swift ENG-excl1-string-key | fixed | `swift_T133965fae69d` |
| Swift ENG-scope-text-contains | fixed | |
| Swift ENG-site-result-type, ENG-flatmap-identity, ENG-collect-over-eager, ENG-enumerate-index-absorption | left | |
| Swift TAB-components-split, TAB-std-returns | fixed rows; FE (no candidate in stored facts) | `swift_T075fcbe13bd6` |
| Swift TAB-contains-trailing-closure, TAB-append-label, TAB-failable-init-optional | left | |
| Julia ENG-excl1-literal-key | fixed in the engine (index `key`, literal args); FE: the stored facts reduce `:x` to `{var: true}` | `julia_T07ea41802774` stays `undetermined` |
| Julia ENG-zero-arity-subscript, ENG-scalar-iteration | fixed | `julia_T5db2b1298c67` |
| Julia ENG-scope-text-contains (`occursin`) | fixed | `julia_Tc43811915513` |
| Julia ENG-canon12-multidim, ENG-loop-body-call-args (`at_back`), ENG-loop-jump-unknown-provided (R-ACC-5) | fixed | |
| Julia ENG-site-result-type, ENG-broadcast-fill/-assign-copy/-ref-scalar, ENG-result-deref-exception, ENG-canon12-after-stage, ENG-canon4-eager, ENG-slice-kind, ENG-canon9-eager-slice, ENG-push-element-as-input, ENG-slice-assignment, ENG-slice-into-broadcast, ENG-nested-loop-attribution, ENG-loop-nest-absorption, ENG-access-merged-into-pipeline | left | |
| Julia TAB-julia-missing-ops, TAB-julia-container-ctors, TAB-bare-type-pattern, TAB-tuple-vararg-pattern | fixed rows; FE for names the front end did not emit | `julia_T0580b06b8b84`, `julia_T148ba7ac4e31`, `julia_Tee9667bdaac1` |
| Julia TAB-julia-returns | partly (library returns; globals/field types listed but not read) | |
| Julia TAB-view-row, TAB-undef-ctor | left | |

## J. Oracle under spec v2 (comparator and validator v2, `tests/run_oracle.py`)

C++ **167/167** idioms (178 records; new hand-written IR 2 facts for all 55 new C++ idioms and traps), Rust
**128/158** (facts written for 33 of the 57 new Rust idioms; the 30 failures are exactly the idioms without facts:
I119-I122, I124, I126, I130, I138, I140, I141, I143-I145, I149, I150, I153, I159, I161, I163, I164, I169, I170, I177,
I182, I183, I186, I189, I191, I197, I198) — total 295/325 (90.8%). Every failure on an idiom that has
facts was an engine defect and was fixed; **no expected record is suspected wrong**. Changed oracle facts: I94 Rust
(the corpus now uses an iterator constraint). validate.py v2: 0 errors.

## J2. In-sample check on the pilot (P2; IN-SAMPLE, D-023)

Engine 2.0.0+2026-12-06.fa4ee22d8619 re-run on the stored P2 facts (front ends unchanged; 140 units, 0 internal
errors) into `research-work/pilot-records-v2/`; v1 records (engine 1.1.0) scored by the same script
(`research-work/engine-v2/insample.py`, reproduces the v1 figures of `pilot/analysis/README.md`). Reference: adjudicated
labels, compared on detection at the exact anchor, `kind_family`, and `needed_class` after the mechanical conversions M5,
M7, M9 (relabel-map §2); relabel-flagged records not excluded. Site-weighted estimates (unweighted in brackets):

| | precision A v1 | v2 site only | v2 undetermined as site | needed class v1 | v2 site only | v2 undet. as site | recall B v1 / v2 site / v2 upper |
|---|---|---|---|---|---|---|---|
| C++ | 0.912 (0.764) | 0.958 (0.897) | 0.914 (0.800) | 0.743 (0.736) | 0.704 (0.846) | 0.750 (0.824) | 0.836 / 0.614 / 0.836 |
| Rust | 0.196 (0.653) | 0.627 (0.909) | 0.202 (0.684) | 0.360 (0.646) | 0.995 (0.840) | 0.679 (0.821) | 0.718 / 0.228 / 0.857 |
| Swift | 0.902 (0.789) | 0.974 (0.941) | 0.916 (0.849) | 0.711 (0.812) | 0.999 (0.938) | 0.997 (0.891) | 0.834 / 0.067 / 0.834 |
| Julia | 0.506 (0.709) | 0.705 (0.899) | 0.632 (0.754) | 0.609 (0.789) | 0.676 (0.790) | 0.674 (0.809) | 0.842 / 0.676 / 0.826 |

The site-only view is low on recall because the stored facts carry none of the IR 2 status facts: every receiver typed
outside the file is `undetermined` (`declaration_not_read`); the v1 labels kept a site when the labeller confirmed the
type by reading other files. The figures move again when the front ends emit IR 2 facts.

## K. For the tooling owner (validate.py, compare.py, main-study/tools)

ir.md was aligned with `build_regions.py` where they differed (changelog entry "IR 2 correction"): `code_lines` is a
flat list, `code_lines_rle` is `[[first, count]]`, file `reason`. Remaining differences, kept on purpose:
1. Front ends do **not** report `code_role`, `vendored`, `generated` in file facts (codebook decisions; ir.md §1).
   `build_regions.py` should read them from the engine's frame output (`python3 -m engine --facts F --frame FRAME.jsonl
   ...`, one `file` entry per file with those flags, `analysed`/`reason`, `code_lines_rle`, then the `function` facts),
   or apply validate.py's v2 path rules plus the R-CTX-GEN head-comment rule itself; raw front-end facts alone leave
   vendored and generated files in scope.
2. `file` records (schema §3.5, `additionalProperties: false`) cannot carry `vendored`/`generated`/`code_lines`;
   only the frame output has them.
3. F `not_in_build`: the engine writes `analysed: false, reason: not_in_build` only when the F front end emits a file
   fact for the unbuilt file (ir.md §16.4 now requires it); the engine also writes an `analysed: true` file record for
   every file that holds a candidate, so `coverage_map` sees every analysed file.
4. Function facts carry `start`/`end` as `{line, col}` objects (the tool also accepts lists); `kind` values
   `function`, `method`, `closure`, `accessor`, `macro`, `short_form`.
5. `not_site` records are never written by the engine (optional in schema §1).
6. Instantiation sources use the generic site's source ids (`s0`, …), `schema_version: "2"`.

## L. For the front-end teams (IR 2, ir.md §16)

Facts the v2 rules need and that the stored pilot facts lack: `values[].searched`, `sequence_uses`,
`binding.declared_in`, type `origin`/`module`/`defines` (without them every receiver typed outside the file is
`undetermined` at P0-P2); index `key` for literal keys (Julia), `k`/`constant` for named constants; `file` facts for
every file (`code_lines`, `cpp_only_token`, `reason`, F `not_in_build`) and `run.repo_has_c_files`; `function` facts;
`binding.init.length` + bound `tokens`; `secondary`, `continues`, `condition_tests_empty`, `drains`; result
`guard`/`last_element_test`/`zero_test`; exits `assert`/`panic`; `through` + `element_is_reference`; `recursion.params`
and `exits`; `context.conditional`/`compiled`; dereferences as stage `*` with an index argument; destructuring as stage
syntax `pattern`; and candidates for the new table names (rows are emitted for names in the tables: `compare`,
`find_first_of`, `next`/`prior`, `components`, `size`/`axes`/`lastindex`, `strip`, `split`, `replace`, `Tuple`/`Dict`,
`*` on strings, …).

---

# (v1 history) Codebook issues and front-end requests (shared engine, spec version 1)

History: the first version of this file (spec v0) listed 33 codebook issues (A1–A26, B1–B7) and four table
issues (D1–D4). The spec author resolved all of them in spec v1 (`spec/CHANGELOG.md` §1–§3, 13 engine instructions
in §6). This version records how the engine implements v1, the oracle results under v1, the issues that remain
or are new, and the answers to every front-end request (section F).

## A. Spec v1 instructions and how the engine implements them

| # | v1 instruction (CHANGELOG §6) | Implementation |
|---|---|---|
| 1 | Δ: one value per axis | the tables hold full vectors (no Δ strings); nothing to parse |
| 2 | `required_min` by M1–M6; drop `ENGINE-REQMIN-TABLE` | `engine/caps.py:req_min` implements M1–M6 for every source; *semantic* `exact` = an `op: size` site or a size absorbed by R-UNIT-5 (tracked per source), every other `exact` algorithmic; *exhaustive* = `early_exit: none`, not an access site, not a lazy escape, not a sink; rearrangement = `sort`/`partition`/`rotate`/`reverse`/`shuffle`/`select`/`heap` in place on that source; write-behind detected from loop accesses (a write at an index that no read uses). The table overrides are gone |
| 3 | Order O1–O7 | O1 sorted rows; O2 positional outputs (last stage `map` in place, or a loop writing through the element) suppress `zip`'s sequencing; O3 access ops `none`; O4 an eager stage adds `sequenced` only when it is the site's last stage; O5 `take`, `drop`, `drop_last`, `step`, `slice`, `window`, `chunk`, `group`, adjacent `dedup`, `take_while`, `drop_while`, `zip`, `enumerate` sequenced; `nth` as an access-like terminal `none`; O6 unknown accumulator/element type → `sequenced` (library folds and loops); nested loops order-free when every inner body is (recursively) |
| 4 | Order propagates through eager intermediates | the path of a source stops at the first eager stage for all axes but order; the order rows of the downstream stages are merged in (rule tag `R-PROP`); the eager stage adds `finite` |
| 5 | `early_exit` | `data` for every `binary_search` and sorted intersection; `count` for variable-end slices; `none` for access sites |
| 6 | R-LOOP-4 size-derived bounds | a bound with `from_size_of` (or a local initialised from the size, `via_local`) is end detection for the whole nest (J27: the engine assumes the nest reaches the end when a size-derived bound is present) |
| 7 | `count` idiom with unconditional counters | `update` with `op +`, `rhs const`, conditional or not |
| 8 | R-CANON-6 binary transform / multi-source broadcast → `zip, map` | C++ table row `transform` with two value inputs expands to `zip (lazy), map (in_place)`; broadcasts with more than one array operand get a `zip` stage |
| 9 | Julia one-argument `count` | already a counting row (no `canon14`) |
| 10 | R-SCOPE-TEXT by argument kind; pattern is a second source | `find`/`search_subseq` decided from the first argument: string literal or string-typed value → `search_subseq`, character literal, closure, function or element-typed value → `find`; the pattern becomes a source (a literal gets the table's `string_literal_type`) with the row `Δ{multi, sequenced}`; position-result requirements are not given to the pattern |
| 11 | `declared` for unconstrained parameters; inline generic lambdas | `declared` (all unknown) + `declared_native: "unconstrained"` (already); inline lambdas: a closure parameter typed by the stage (`element_of`) is not a generic definition |
| 12 | R-PAR all sources; R-UNIT-6 both sites | unchanged |
| 13 | `schema_version: "1"` | site and instantiation records |

Other v1 items applied: `materialize` for terminals writing through a back-inserter into a local (I74); `scalar` for a
pop/erase whose result is used (codebook §8.7, I106); R-RESULT: a position result compared by order is `scalar` and
adds `ordered` (I72); compare/retraversal groups as before. Table corrections D1–D4 applied through
`spec/tables/make_tables.py` (`const char*` mutation `[]`, `char*` keeps `swap, assign`; String/&str default view
stated; `subrange` row and adaptor rows cite the v1 schema rows, status U).

## B. Oracle under spec v1

Ideal level-F facts → engine → `compare.py conformance`:

| | v0 engine, v0 expected | v1 engine, v1 expected |
|---|---|---|
| C++ | 88/105 | **105/105** |
| Rust | 83/96 | **96/96** |
| total | 171/201 (85.1 %) | **201/201 (100 %)** |

`validate.py`: 0 errors on both record files (one `RES-PARTLY-UNKNOWN` warning each: the all-unknown `declared`
vector of I95/I96, which the spec author also gets). The oracle facts were **not** changed for v1: no changelog item
changes what an ideal C++ or Rust front end reports (the facts already reported argument kinds for R-SCOPE-TEXT and
`from_size_of` bounds). No idiom fails, so there is nothing left to classify as engine limit, IR gap or disagreement
for C++ and Rust at level F.

Lower levels of the same facts (the facts deleted above the run level), for orientation: Rust P2/P3 106 records,
P1 108, P0 123, all schema-valid.

## C. Issues that remain or are new under v1

| # | Rule | Issue | Implemented |
|---|---|---|---|
| C1 | J27, R-LOOP-4 | Whether a size-derived bound reaches the end cannot be read from the facts (`rows = size/cols` with an inner `cols` bound). | Any size-derived bound in a nest → end detection for the nest. A front end that sees a partial bound (`len/2`) should not report `from_size_of` |
| C2 | §8.2 / table `lazy_if_lazy_receiver` | Swift `map`/`filter` are lazy only on a `LazySequenceProtocol` receiver; a neutral `lazy` stage (e.g. `zip`) is not one. | Lazy only when the receiver chain contains `.lazy` or a stage made lazy that way (Swift I33 vs I40) |
| C3 | R-CTX-GENERIC | A stage on a generic receiver with a concrete result type: Rust `s.as_ref()` (`S: AsRef<[i32]>`, I94: generic, class unknown) versus `reader.lines()` (`R: BufRead`, I91: class `io`). Both results depend on the parameter in the letter of the rule. | Pass-through views keep the generic source; a stage whose result type is an `io`/`generator` class is a new source of its own class. Matches both expected records; the codebook could say so |
| C4 | R-ORDER O6 | A loop body statement that is a separate site (a call not through the induction variable, Rust E1 `out.push(0)`) is not on the list of order-insensitive updates. | The loop is `sequenced` |
| C5 | R-ACC-1 with an index outside the normal form | `dst[4 \| ((len-1) << 2)]` (C++ E1): an index the front end reports as `unknown`. | Attributed to the loop it appears in; `access: unknown` (the jump cannot be decided) |
| C6 | schema §8 / comparator | An instantiation of a helper (`project_helper` at the I44 call) is a correct record that lands on a SITE line, so I44 fails at F for Swift and Rust (Rust E4, Swift I44). | Not an engine matter: the comparator or the expected records should ignore instantiations whose `site_anchor` is on a HELPER-SITE line |

## D. Results of the front ends' own facts (read-only check)

Swift (`analyzers/swift/conformance/{F,P2}.facts.jsonl`, the only committed team facts): **F 83/85, P2 82/85** with the
current engine (before this update the Swift team reported 17 engine issues on the same files). Remaining:
- I44 at F: extra instantiation record of the helper (C6, comparator/expected records, not the engine).
- I91 at F and P2: the `readLine()` value's P2 type is `_`, not the `$StandardInputLines` pseudo type that
  `swift.additions.json` defines, so the class stays unknown (front-end fact; see Swift E12).
- I81 at P2: without the F result types, the element type after `compactMap { $0 }` is not shown to be an integer, so
  v1 O6 gives `sequenced` (correct for P2 under v1; the expected record is a level-F record).
- I94.i at P2: instantiation records exist only at F (contract).
The engine produces no crash on any team facts file. Table addition made for these runs: Swift `map`, `filter`,
`compactMap`, `flatMap`, `sorted` carry `eager_into: contiguous_growable` (they return an `Array` whatever the
receiver; schema §7.6 "map (eager)"), so `consumption.into` is decided at P2.

## F. Answers to the front-end requests (checked last at 02:29 on 2026-12-06)

### C++ (`analyzers/cpp/ir-requests.md`, `engine-issues.md`)

| Item | Answer |
|---|---|
| E1 crash `pos_used` on a loop with a non-linear index | **Fixed** (the attribute has a default; also the cause of Swift E1 and Rust E1). The access with `index: {unknown: true}` now belongs to the loop: one `index_loop`, `dst` sink `fixed_array`, mutation `assign`, `access: unknown`, `early_exit: count` (`tests/regressions/cpp_E1.jsonl`). With `index: {var: true}` the access is, by R-UNIT-3, a separate site that needs an anchor |
| `x_loop_convert` | Kept as `x_` (a comparison baseline, not a fact a codebook rule consults) |
| `x_name` on iterator offsets | Kept as `x_` (informative; the codebook only needs `k`) |
| gaps (element types of view locals at F) | Front-end limitation as stated; no IR change |

### Swift (`analyzers/swift/ir-requests.md`, `engine-issues.md`)

| Item | Answer |
|---|---|
| R1 `x_mode` | **Adopted** as stage `mode`; `write` → `index_write`, `readwrite` → `index_write` with the source `inout` |
| R2 `x_optional_chain` | **Adopted** (`optional_chain`, informative) |
| R3 `x_passes_param_to` | **Adopted** (`closure.passes_param_to`); an unknown callee makes the site escape `passed_unknown`; a raw view taken through a closure no longer counts the closure's returned value as an escape (I69 passes) |
| R4 `x_imports` | **Adopted** (`file.imports`, informative) |
| R5 `x_implicit_self` | **Adopted** (informative; report `self` as the receiver value when its type is known) |
| R6 `x_unwrap` | Kept as `x_` (audit only) |
| R7 `x_where_clause` | **Adopted** as loop `header_filter`: a `filter (lazy)` stage before `for_each` |
| `var_type` level | **Adopted**: `var_type` may be `{value, lvl}`; the effect stays at P1 |
| trailing-closure labels | No change (no rule consults them) |
| E1 crash | Fixed (see C++ E1) |
| E2, E3, E5, E6, E15, E16 (`.lazy` pipelines) | **Fixed**: `lazy_if_lazy_receiver` is implemented (C2), so lazy bindings merge (R-UNIT-2), returned/passed lazy maps escape, folds after a lazy filter are order-free, `lazy.map{}[k]` needs `random`, `prefix(10)` over `1...` needs no `finite` |
| E4 `[a, b].joined()` | **Fixed**: a receiver with `literal_list` gives one source per member and R-CANON-10 `concat` |
| E7 `into` from the stage result type | **Fixed** |
| E8 nested order-free loops | **Fixed** (v1 O6) |
| E9 `rows = a.count / cols` | **Fixed** (v1 R-LOOP-4) |
| E10 range subscript without its own value | **Fixed** (the receiver supplies the value) |
| E11 `reversed()` on a lazy filter | **Fixed**: the receiver's direction is computed through the adaptor rows (`min:`/`as_base`) |
| E12 `while let line = readLine()` | Engine side works with the additions' pseudo type (`$` pattern syntax fixed earlier); the committed facts give `readLine()` the P2 type `_`, so the class stays unknown: a front-end fact to correct |
| E13 pattern source, `scalar` | **Fixed** (v1 R-SCOPE-TEXT, R-RESULT) |
| E14 `y[i] += …` read as `map` idiom | **Fixed**: `map` needs a plain write |
| E17 `required_min.order` of a keyed stable sort | **Fixed** (M6 keeps `sequenced`) |

### Rust (`analyzers/rust/ir-requests.md`, `engine-issues.md`)

| Item | Answer |
|---|---|
| E1 crash on a loop with a call on another value | **Fixed**: one `foreach_loop` (`Δ{finite, sequenced}`, C4) and one `access` `append` site for `out.push(0)` (`tests/regressions/rust_E1.jsonl`) |
| E2 `element_of` not used | **Fixed**: a constant-index subscript of a closure parameter that is an element of `window`/`chunk` with literal size, `zip` or `enumerate` is absorbed (R-UNIT-4) (`tests/regressions/rust_E2E3.jsonl`) |
| E3 `as_ref()` on a generic receiver | **Fixed** (C3): the site stays a generic definition, class unknown, `declared` from `AsRef<[i32]>`, instantiation records emitted |
| E4 helper instantiation on a SITE line | Not an engine matter (C6) |
| R1 `x_needless_range_loop` | Kept as `x_` (baseline, as for C++) |
| R2 `x_receiver_is_iterator_lvl`, R15 `x_element_ref_lvl` | **Adopted**: `receiver_is_iterator` and `element_ref` may be `{value, lvl}`; the `x_…_lvl` spelling is converted, so a mixed-level facts file can be filtered |
| R3 `decl.x_trait` | **Adopted** (`decl.trait`, informative) |
| R4, R17 receiver type before auto-deref | Kept as `x_`: report the value's own (unadjusted) type in `values[].types`, which is what the engine reads |
| R5 turbofish | Not adopted: put the target into `result.into` (that is the field the engine reads for materialisation); the element of `sum::<i32>` into the stage's `result_type.element` |
| R6 `x_compound_op` | **Adopted** (`result.compound_op`; same effect as stage `mode: readwrite`) |
| R7 `x_tested_by` | Kept as `x_` (audit) |
| R8 `x_returned_from: "closure"` | **Adopted** (`result.from_closure`): not an escape of the enclosing function |
| R9 `x_match_scrutinee` | Not adopted: report `use: bound` with one `binding.uses` entry per arm use (`absence_test`, `position_arg`, …) |
| R10 `x_pattern`, R11 `x_let`, R13 `x_slice`, R14 `x_in_nested_loop`, R16 `x_cast` | Kept as `x_` (audit or informative; no rule needs them beyond existing fields) |
| R12 `x_in_condition` | Not adopted: a worklist loop is `condition_reads: ["traversal"]` with a cursor of kind `state` over the popped container |
| R18 `expansions` for macro bodies | Not adopted in v1 (the codebook has no record for macro expansions); open for the main study |

### Julia (`analyzers/julia/ir-requests.md`, `engine-issues.md`)

| Item | Answer |
|---|---|
| E1 `x in v` excluded as keyed lookup | **Fixed**: the collision condition `container_class` is evaluated on the container argument |
| E2 comprehension with `driver_call` | **Fixed**: the comprehension fact is absorbed into the driving call (no second record, no retraversal group) |
| E3 collisions on free functions | **Fixed**: for calls without a receiver the first sequence-like argument plays the receiver's part in table conditions (I83 excluded) |
| E4 body calls of mutators | **Fixed**: call rows are tried after method rows; the optional body-call `syntax` can say which |
| E5 `@view v[r]` extra `slice` | **Fixed**: a `slice`/`view` stage with a range argument is replaced by its implicit stages |
| E6 `findfirst` over a `Dict` | **Fixed** (J19: no position result over a map) |
| E7 bound result compared later | Under v1 R-RESULT the expected consumption is `scalar` with `ordered` and a retraversal group: the engine does that from a binding use `compared_order` |
| R1 generator as stages vs comprehension fact | **Answered and adopted** (`comprehension_of`); either form works (§15) |
| R2 `var_type` level | **Adopted** (box) |
| R3 `x_subscripts` | **Adopted** (`subscripts`, informative; the engine uses the linear `index`) |
| R4 `x_method_table` | **Adopted** (`method_table`): types missing from the table get class `user_defined` and `provided` from the schema §7.4 trait rows; `passes` unknown |
| R5 `x_type_status`, R6 `x_executed`, R7 `x_span`, R10 `x_fallback` | Kept as `x_` (run metadata, not codebook facts) |
| R8 `x_readwrite` | **Adopted** (stage `mode: readwrite`) |
| R9 `x_imports` | **Adopted** (`file.imports`) |
| R11 `x_tuple_swap` | Kept as `x_`; the additions' row `=` with `args_subscripts_same_value` is what the engine uses |
| R12 state cursors | **Answered** (§15): kind `state`, with or without an access, both give a `cursor_loop` |

Counts: 69 items in the eight files (C++ 3, Swift 25, Rust 22, Julia 19). Engine issues: 29, of which 27 fixed
(C++ 1, Swift 16, Rust 3, Julia 7, including Julia E7, resolved by spec v1) and 2 that are not engine defects (Swift
E12: front-end type; Rust E4: comparator). IR requests: 16 optional fields or boxes adopted (`x_` spellings still
accepted); the rest kept as `x_` (baselines, audit, run metadata) or answered by an existing field.


## G. Freeze round (engine 1.1.0, frozen for the pilot)

### G1. Issues resolved in this round

| Item | Resolution |
|---|---|
| Rust E5 `multi_use` without `uses` | **Fixed** two ways: stages chained after a scalar-producing terminal (`find`, `min_max`, `fold`, `position`, …) are not sequence operations (`find(..).map(..)` is `Option::map`), so such a chain is not a lazy pipeline; and `multi_use` is chosen only when at least two consumers contribute an operation (otherwise the consumers stay separate sites). No record can have `multi_use` without `uses` |
| Rust E6, Julia E9 site-level resolution while a source is unknown | **Fixed**: a source whose `structure`, `provided` or `required` is entirely unknown while the site-level resolution of that field is determined gets `sources[i].resolution = {field: "unknown"}` (schema §6 per-source override) |
| Julia E8 element type behind `skipmissing` at P2 | **Fixed**: after a `filter_map` stage without a result type the element type is the optional pattern's inner type (`Union{Missing, Int64}` → `Int64`; also `Option<T>`, `std::optional<T>`, `T?`) |
| Swift "Open" section | none open (E-a fixed in the previous round, E-b a front-end correction) |
| C++ `engine-issues.md` | nothing new (E1 fixed in the previous round) |
| `ir-requests.md` (all four, re-read 2026-12-06 ~03:00) | no new requests since section F; the C++ file now reports element types of view locals and generic-lambda parameters at F (front-end side), the Swift file confirms the `{value, lvl}` box for `var_type` |
| Malformed facts in the pilot (found by this round's check) | Swift businessmath P1/P2 give `element_of` as a bare site id; the engine accepts it, and every linking step is now guarded per fact (one malformed fact no longer undoes the links of the whole file) |
| Duplicate anchors in pilot facts (found by this round's check) | The reference P0 front end took C++ `for (…) {` for a function definition named `for`, so its "recursion" candidates shared the loop's anchor. **Fixed** in `p0/frontend.py` (keywords are never function names). Because facts produced before the fix are stored, the engine also numbers records that share an anchor by `ordinal` (R-ANCHOR-6) and adds the note `{"duplicate_anchor": true}`, so every records file has unique anchors |

### G2. Robustness and versioning

- `run()` never loses a site: an exception while mapping, building or writing a site becomes a schema-valid record
  with `kind`, `stages`, sources and every decided field `unknown`, rule `ENGINE-ERROR` and the note
  `{"engine_error": "...", "fact_id": "..."}`; unreadable fact lines are skipped and counted. The run summary
  (`--summary`) gives sites in, records out, absorbed sites by rule (`R-UNIT-2`, `R-UNIT-5`, `R-UNIT-4`, `R-REC`,
  `R-CANON-5`, `R-UNIT-1`), rejected sites by rule (`R-EXCL-*`, `R-CANON-0`), duplicate anchors, internal errors with
  the failing step, and the table additions log. `.gz` facts and records are read and written directly.
- Version `1.1.0+2026-12-06.<hash>` where the hash covers `engine/*.py` and `spec/tables/*.json`; printed by
  `--version`, written into every record (`analyzer.version = "<front-end version>; engine <version>"`) and into
  the summary.

### G3. Views on the conformance artefacts reported by the teams (spec frozen; for settlement after the pilot)

| Idiom | Report | View |
|---|---|---|
| I44 (C++, Swift, Rust at F) | an instantiation record of the helper `project_helper`/`projectHelper` lands on the I44 SITE line | **The record is correct** (R-CTX-GENERIC 4: one instantiation record per distinct type tuple seen at F; the helper is generic and instantiated at that call). It is neither an expected-record error in the sense of a wrong value nor an engine error: the expected file lists only records of the compared sites, and the comparator places instantiation records by `instantiated_at` (schema §2.3 item 5). Recommended settlement: the comparator ignores instantiation records whose `site_anchor` lies on a HELPER-SITE line (or schema §8 says so); no change to the expected records |
| I75 (Julia) idiom | the Julia form `Threads.@threads for i in eachindex(a); out[i] = a[i]^2; end` matches R-IDIOM `map`; the Julia override keeps `idiom: null` | **Expected-record error** in my reading: the signature "`out[i] = f(a[i])` for every element" fits exactly, and C++/Rust/Swift I49 and I105.b (the same loop shape without `@threads`) are expected `map`; parallel execution changes R-PAR requirements, not the idiom. The override probably inherited `null` from the C++ `std::transform` form, which is a call, not a loop |
| I95, I96 (Julia) `declared` | the expected records lacked `declared` | **Resolved in spec v1** (CHANGELOG A10: `declared` all unknown, `declared_native: "unconstrained"`); the Julia team's note predates v1 and the engine agrees with the v1 records |

### G4. Results after this round

Oracle 201/201 (unchanged); P0 detection and field agreement unchanged on the conformance corpus (the P0 fix
concerns C/C++ code with `for` loops directly inside a function, which the corpus does not exercise in the way the
pilot code did); Swift team facts F 84/85, P3 84/85, P2 84/85 (the team's corrected facts; remaining I44 = G3). The
pilot-facts check is in `tests/results/pilot-check.md` (section G5).

### G5. Pilot facts check (frozen engine `1.1.0+2026-12-06.4726eeb08697`)

`tests/run_pilot_check.py` over every stored pilot facts file at the end of this round (455 files: C++ 127, Rust 141,
Swift 129, Julia 58, under `research-work/pilot-runs/` and `analyzers/*/pilot-runs/`): 1,134,807 candidate facts →
995,352 records; **0 internal errors, 0 unreadable lines, 0 validate.py errors**. Warnings only: `LANGUAGE-EXTENSION`
140,378 (C sources such as `.c` files analysed by the C++ front end), `RES-PARTLY-UNKNOWN` 10,631 (partly unknown
vectors with a determined resolution, accepted by validation.md A3), `ESCAPE-MODE` 199, `STABILITY-BASIS` 34. Facts
without a record, by reason: no stage maps to a table operation 93,771; identity adaptors only (R-CANON-0) 27,564;
counting loops (R-EXCL-8) 22,618; R-EXCL-3 14,014; R-EXCL-7 12,958; R-EXCL-1 6,406; R-EXCL-2 5,354; R-EXCL-4 139;
other 1. An earlier pass found one facts file deleted while it was read (a team rewriting its run); the engine now
also tolerates truncated gzip input (reads what is there, counts the rest as unreadable).
Remaining open: the I44 comparator rule and the I75 Julia expected idiom (G3), to settle after the pilot.
