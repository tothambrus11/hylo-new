# Engine issues found by the Julia front ends

**Status (re-checked 2026-12-06 against the spec-v1 engine, after the pilot started):** all nine issues E1-E9 are
fixed. The affected idioms pass at every level that has the information (P2/P3/F), the P1 records validate without
errors (E9), and the minimal reproductions in `tests/engine-repro/` (`E8/e8.jl` at P2: `fold` order `none`; `E9/e9.jl`
at P1: `structure`/`provided` resolution `unknown`) give the expected records. No Julia engine issue is open.

Cases where the shared engine (`analyzers/common/engine`, state of 2026-12-06 around 02:20 UTC) produces a wrong
or missing record from facts that are correct by `analyzers/common/ir.md`. The front end does not compensate
(analyzers/README.md). Each entry gives the conformance idioms affected, an abridged fact, the expected record
(`spec/conformance/expected.jsonl`, Julia overrides applied) and the engine behaviour with the code location I read.
Fact excerpts are from `analyze --level F` on `spec/conformance/julia` (the same facts appear at P2 without the
`lvl: F` objects).

## E1. `x in v` is always excluded as a keyed lookup (I08, I73)

Facts (I08, `idiom_I08_contains_value(v::Vector{Int}, x::Int) = x in v`):

```json
{"construct": "chain", "chain": {"stages": [{"name": "in", "spelled": "in", "syntax": "operator", "lvl": "P1",
  "args": [{"kind": "value", "value": "v0"}, {"kind": "value", "value": "v1"}], "arity": 2}]},
 "values": [{"vid": "v0", "expr": "x", "is_scalar": true, "lvl": "P2", "types": [{"canonical": "Int64", "via": "declaration", "lvl": "P2"}]},
            {"vid": "v1", "expr": "v", "types": [{"canonical": "Vector{Int64}", "element": "Int64", "via": "declaration", "lvl": "P2"}]}],
 "result": {"use": "returned", "lvl": "P1"}}
```

Expected: one `access`-free `call` record, `contains` (terminal), input `contiguous_growable`, required `Δ{}`.
Engine: no record. `chain.py` `Mapper.cond` treats the collision condition `container_class` with `pass`, so the
condition is true and the julia.json collision `["in", "∈"] → R-EXCL-1 when container_class ∈ {hash_map, hash_set}`
fires for every `in`, including over a `Vector` and a `String` (I73 `c in s`).

## E2. A comprehension fact with `driver_call` is not merged into the driving chain (I26, I30)

Facts (I26, `sum(x * y for (x, y) in zip(a, b))`): a chain fact `j1-25` with stages `zip`, `for`
(`syntax: comprehension_clause`, mapped to `map` lazy by `julia.additions.json`), `sum` (argument
`{"kind": "stage", "stage": "stage:1", "x_comprehension": "j1-26"}`), and the comprehension fact `j1-26` with
`"driver_call": "j1-25"` (ir.md §8).
Expected: one record, pipeline `zip(lazy), map(lazy), fold(terminal)` anchored on `sum`, no retraversal group.
Engine: two records: the pipeline (correct ops) and a second `comprehension` record at the `for` token; because both
traverse `a` and `b` in one function they get a retraversal group and `restartable` passes (wrong). No engine code
reads `driver_call`. Related IR ambiguity: ir-requests.md R1 (how a stage refers to a comprehension).

## E3. Collisions keyed on `receiver_class` never apply to free functions (I83, NOSITE)

Facts (I83, `map(x -> x * 2, (1, 2.0, 3))`): stage `map` (syntax `call`, no receiver), args closure and
`{"kind": "value", "value": "v0"}` with `v0 = (1, 2.0, 3)`, type `Tuple{Int64, Float64, Int64}` (`via: literal`, P2).
Expected: no record (R-EXCL-4, heterogeneous tuple).
Engine: a `map` record. The julia.json collision `["map", "sum", "foreach"] → R-EXCL-4 when receiver_class ∈
{not_a_sequence}` is evaluated by `Mapper.cond` on the stage's *receiver*; Julia calls have none (the sequence is a
positional argument), so the condition is undecided and the collision never fires. The type of the argument is known
from P2 on (`Tuple{$...}` → class `not_a_sequence` in julia.json).

## E4. Body calls of Julia mutators map to an unknown operation (I51, I53, I59, I60, I82)

Facts (I51, `for i in reverse(eachindex(a)); push!(out, a[i]); end`):

```json
"calls": [{"value": "v2", "name": "push!", "spelled": "push!", "position": null, "args_from_elements": true, "result_to_ivar": null}]
```

Expected: sink `out` with `required.mutation = ["append"]`, site `mutation: append`, idiom `map`.
Engine: `["unknown"]` mutation and `mutation: unknown` (I59/I60 with `deleteat!`/`insert!`: role `input` instead of
`inout`, mutation unknown). `loops.py` `_call_op` looks the name up with `syntax = "method"` whenever the call has a
`value`; the Julia rows for `push!`, `append!`, `insert!`, `deleteat!`, `pop!` have `syntax: ["call"]` (free functions
whose first argument is the sink), so no row matches and the op is `unknown`. §7.3 calls have no `syntax` field the
front end could set.

## E5. `@view v[r]` keeps an extra `slice` stage (I66, I103)

Facts (I66, `sum(@view v[2:end-1])`): stage 0 `{"name": "@view", "syntax": "macro", "receiver": "v0", "args": [{"kind":
"range", "value": "v0", "lo": {"base": "start", "offset": 1, "k": "literal"}, "hi": {"base": "end", "offset": -1, "k":
"literal"}}]}`, stage 1 `sum`.
Expected: `drop(lazy), drop_last(lazy), fold(terminal)` (R-CANON-7, R-CANON-9); I103 (`@view v[i:j]`): `slice(lazy), fold`.
Engine: `drop, drop_last, slice, fold` and `slice, slice, fold`: the range argument is expanded into `drop`/`drop_last`
(or `slice`) stages *and* the `@view` stage itself is kept as `slice` (julia.json maps `view`/`@view` to `slice`),
which also makes I66 require `random` (the remaining variable-bound `slice`).

## E6. `findfirst` over a `Dict` is treated as a position result (I87)

Facts: stage `findfirst` (args: curried function `>(t)`, value `d` of type `Dict{Int64, Int64}`), result `returned`.
Expected: consumption `scalar`, `escapes: false`, required `Δ{sequenced}` (codebook J19: Dict keys are lookup values,
not positions).
Engine: consumption `position`, `escapes: true` (`returned`), required `Δ{multi, equality, sequenced}`: the
`position_result` flag of the julia.json `findfirst` row is applied without regard to the source class.

## E7. A bound find result compared later through `first(r)` is not a position (I72)

Facts (I72): `r1 = findfirst("ab", s)` with `result: {"use": "bound", "binding": {"uses": [{"kind": "absence_test"},
{"kind": "compared_order", "site": "<I72.b fact>"}]}}` (after a front-end fix on 2026-12-06; before it the second use
was `source_of` the `first(r1)` site).
Expected: consumption `position`, required `Δ{multi, ordered, sequenced}`, `text_op: true`, no retraversal group.
Engine: consumption `scalar`; the two searches of the same string get a retraversal group. The C++/Rust facts compare
the results directly (`result.use: compared_order`); a binding whose uses include `compared_order` is not linked.

## E8. P2: the element type behind `skipmissing` is not narrowed (I81, fixed)

Facts (I81, `sum(skipmissing(v); init = 0)` with `v::Vector{Union{Missing,Int}}`): stage 0 `skipmissing` (args value
`v0`), stage 1 `sum` (args stage 0, keyword `init` literal `0`); `v0` has the P2 type
`{"canonical": "Vector{Union{Missing, Int64}}", "element": "Union{Missing, Int64}", "via": "declaration", "lvl": "P2"}`.
Expected: required `Δ{finite}` (integer `+` is commutative, R-ORDER-2; `skipmissing` removes the `Missing` part,
R-CANON-11). Engine at P2: `order: sequenced` (rule `R-ORDER-O6`): the element type reaching the fold is taken as the
source's element type `Union{Missing, Int64}`, which is not an integer type; julia.json's `optional_patterns`
(`Union{Missing, $T}`) would give `Int64` after the `filter_map` stage. At P3/F the record is right because the stage's
compiler result type `Base.SkipMissing{...}` carries `eltype Int64`.

## E9. P1: unknown values with a determined resolution (I72, fixed)

At P1 the two `findfirst("ab", s)` records (I72) have `sources[0].structure` and `sources[0].provided` equal to
`unknown` while `resolution` gives `P1` for them; `analyzers/common/validate.py` reports 4 errors
`RES-KNOWN-VALUE-UNKNOWN` (schema.md section 6: a field is `unknown` iff its resolution is `unknown`). Facts at P1: stage
`findfirst` (args literal `"ab"`, value `s` with binding only, no type facts). Expected: resolution `unknown` for both
fields. The P2, P3 and F records validate without errors.

## Shared with the other languages (not Julia-specific)

The following failures also occur on the engine's own C++/Rust oracle facts (`analyzers/common/tests/results/*.compare.md`)
and are classified there (`analyzers/common/codebook-issues.md` §B): I11 and I12 `required_min`, I14, I15, I54, I69
`required_min.size`, I28 `required.size`, I66 `required.order`, I75 `required.size`. They are listed in
`conformance-results.md` as engine/codebook causes, not re-described here.

## Repair round (spec v2, engine 2.0.0 in progress on 2026-12-06): facts emitted, records not yet right

Observed with the engine snapshots of 2026-12-06 08:20-08:40 UTC while the engine was being updated; the facts are in
`tests/test_repair_v2.py` (one test per item). Re-check after the engine freeze.

- **E10 splat arguments are not read** (R-CANON-19; pilot field-042, I167): `[read_types..., FileSpec]` gives stage `vect`
  with `{"kind": "splat", "value": v0}`; the engine maps `vect` to `collect` (additions row) but the record has no source
  (the splatted value is not taken as an input). Same for `Dict(ps...)` (I167).
- **E11 raw views from implicit conversions are not emitted** (F5, R-ANCHOR-8; I117, I118): `ccall(:strlen, Csize_t,
  (Cstring,), s)` gives a `ccall` stage whose argument carries `implicit_conversion {to: pointer, param_type: Cstring,
  anchor}`; no record is written.
- **E12 a broadcast consumed by a call stays a separate record** (R-UNIT-1; pilot field-052, I192): facts link the
  broadcast (`result.use: iterated`, `result.site`) to the `all` chain; the engine writes a broadcast record and an
  `any_all` record whose source is the expression `y .== yg`.
- **E13 accesses through destructured loop variables are separate access sites** (R-UNIT-3a; pilot anchor_differs-001/006):
  the loop fact has `element.destructured [{names: [mm, nn], from: k, how: cartesian}]` and the accesses `ka[nn]`,
  `dx[mm]` with terms in `nn`/`mm`; no separate chain facts exist, yet the engine writes two access records at those
  anchors (they come from the loop's accesses whose terms name no induction variable).
- **E14 comprehension accesses** (R13): `x_accesses` is not read, so the comprehension's sources lack `A`, `fx`.
- **E15 destructuring pattern** (R-UNIT-11, I183): stage `=` with syntax `pattern`, arity 2, receiver `v` gives an
  `index_read` record without `args.k` (expected `k: literal`).
- **E16 header subscript by an outer variable** (I134): the inner loop's header stage `m[i]` now has the index
  `{terms: [{i, 1}]}`; the outer `index_loop` record (I134.a) is not written (absorbed).
