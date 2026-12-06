# Codebook issues and front-end requests (shared engine, spec version 1)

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
