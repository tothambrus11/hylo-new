# Measurement spec: changelog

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
