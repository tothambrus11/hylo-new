# IR requests from the Swift front ends

Facts that the Swift front ends can see, that the codebook needs, and that IR 1
(`analyzers/common/ir.md`, `ir.schema.json`) cannot express. Each is emitted today as an
optional `x_` field (allowed by the schema's `^x_` pattern properties) so that the engine
owner can adopt it without a front-end change.

**Status 2026-12-06 (later the same day):** R1–R5, R7 and the `var_type` request were adopted in
ir.md's "spec v1 update" (stage `mode`, `optional_chain`, `implicit_self`, closure
`passes_param_to`, `file.imports`, loop `header_filter`; `var_type` as a `{value, lvl}` box), with
the `x_` spellings still accepted. The front end now emits `var_type` as a box; the other fields
are still emitted under their `x_` names, which the engine accepts. R6 was not adopted (audit only).

| # | Field emitted now | Where | What it says | Why the codebook needs it | Conformance effect today |
|---|---|---|---|---|---|
| R1 | `x_mode: "write" \| "readwrite"` | chain stage with `syntax: subscript` | the subscript is the target of `=` or of a compound assignment (`a[k] = x`, `a[k] += 1`) | `index_write` versus `index_read` (codebook §4.4 row `nth, index_read, index_write`; R-MUT `assign`; role `sink`). IR 1 has an access `mode` only for loop accesses (§7.2), not for single subscripts outside loops (§6). | I101 fails at every level (`index_read`, role `input`, no `assign`). |
| R2 | `x_optional_chain: true` | chain stage, and the receiver value | the member is reached through optional chaining (`o?.map {…}`), so the stage operates on the **unwrapped** value | R-EXCL-2 (operations on Optional are not sites) must not fire for `o?.map` when `o: [Int]?`: there `map` is `Array.map`. The front end also gives the receiver's P2 type as the unwrapped type (`via: inference`), which the engine already uses; the flag documents why. | none in the corpus; matters on real code. |
| R3 | `x_passes_param_to: [{name, origin}]` | closure argument (`args[].closure`) | a closure parameter (or a member of it) is passed to a function that is not a known library operation (`withUnsafeBufferPointer { cSum($0.baseAddress!, $0.count) }`) | R-SCOPE `passed_unknown`: the raw view leaves the function through the closure. IR 1 closures (§6.3) say nothing about what the body does with the parameter. | I69 `escape_kinds` is `returned` instead of `passed_unknown`. |
| R4 | `x_imports: {value: [...], lvl: "P2"}` | `file` fact | the modules the file imports | P2 may use imports (analyzers/README.md); Foundation versus standard-library-only decides e.g. whether `contains(_:)` on a `String` is Foundation's substring search; Apple-only imports decide the build platform (D-009). | none. |
| R5 | `x_implicit_self: true` | chain stage | an unqualified call inside an extension of a sequence type (`reduce(0, +)` inside `extension Array`) is a method call on implicit `self` | without it the stage looks like a free function and its receiver is unknown | none in the corpus. |
| R6 | `x_unwrap: "!" \| "?"` | chain stage | the stage's result is force-unwrapped or optionally chained | `a.first!` versus `a.first` changes nothing in the record; recorded only for audit | none. |
| R7 | `x_where_clause: true` | loop | a `for … in … where cond` loop filters elements in its header | the filter is a lazy `filter` stage in all but syntax (R-UNIT-3: the header's pipeline is part of the site); IR 1 has no field for a header condition that is not a stage | none in the corpus. |

## Request on `var_type` (IR 1 §7.6)

`effects[].var_type` is a plain string, so a type learned at P2 forces the **whole effect** to
`lvl: P2` (as ir.md §7.6 prescribes). At P1 the engine then sees a loop body without the update
`s += x`, which is a wrong observation (the update is visible in the syntax tree; only its type
is not). Requested: allow `var_type` to be a `{value, lvl}` box, or add `x_var_type`. The Swift
front end now emits `{"var_type": {"value": "Int", "lvl": "P2"}}`, so P1 keeps the effect.

## Other observations not yet emitted

- **Key paths** (`map(\.key)`) are emitted as `{"kind": "projection", "name": "\\.key"}`; no
  request needed.
- **Trailing closures** are reported with `trailing_closure: true` and as a `closure` argument
  appended after the parenthesised arguments; labels of trailing closures after the first
  (`sort { } by: { }`, Swift 5.3 multiple trailing closures) are not recorded (IR 1 has no label
  for them; tree-sitter-swift exposes them).

## IR 2 requests (repair round, 2026-12-06)

The front end now emits IR 2 (`ir_version: "2"`, ir.md §16): `function` facts, file `analysed` /
`reason` / `code_lines_rle` / `line_count` / `size_bytes`, run `repo_has_c_files`,
`binding.declared_in` / `decl_at`, type `origin` / `decl_at` / `defines` / `tuple` /
`element_is_reference` / `extent`, value `from_call` / `sequence_uses` / `searched`, same-file
`stage.decl` (P1/P2) and compiler `decl.kind` / `owner` / `module` (P3/F), index `k` / `constant` /
`names` / `key` / `value`, argument `literal_kind`, `context.conditional`, `result.zero_test`, recursion
`params` / `exits`. Three facts have no IR 2
field and are emitted as `x_` fields:

| # | Field emitted now | Where | What it says | Why |
|---|---|---|---|---|
| R8 | `x_typechecked: {value, lvl}` | `file` fact (P3, F) | whether the semantic level's compiler actually type-checked the file | the pilot counted F as available when under half of a unit's files were typed (error analysis #9, FE-f-dump-coverage); the comparison needs to know which files are within the level's reach. At F, untyped files are also reported with `analysed: false`, `reason: not_in_build` (ir.md §16.4) and contribute no sites; at P3 they keep their syntax facts, so `x_typechecked` is the only signal. Requested: an optional file field `typechecked` (P3/F). |
| R9 | `x_parse_error_regions: n` | `file` fact | number of top-level pieces of the file that tree-sitter-swift still could not parse after re-parsing each piece alone | the file was analysed, but sites in those pieces may be missing or partial: `reason: parse_failure` would overstate it. Requested: an optional count, or `analysed: "partial"`. |
| R10 | `x_unwrap` (R6, kept) | chain stage | audit only | none |

Run-level coverage (`typed_share`, `files_typechecked`, `reach` = full/majority/minority/none,
`unit_timed_out`) is written to `run.json`.
