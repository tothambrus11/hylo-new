# Optional `x_` fields emitted by the C++ front ends (IR requests)

ir.md (IR 1) is extended only by optional fields. These are the `x_` fields the C++ front ends
emit; none of them is read by the engine today. Each is listed with the reason and the level at
which it is emitted.

| Field | Where | Levels | Content | Why |
|---|---|---|---|---|
| `x_loop_convert` | `loop` object (every `for (;;)` loop, outer and nested) | P3, F | `{convertible: bool, check: "modernize-loop-convert", min_confidence: "reasonable", lvl}`: whether `clang-tidy -checks=-*,modernize-loop-convert` (clang-tidy 18.1.3, default `MinConfidence=reasonable`) warns "use range-based for loop instead" at this loop's `for` keyword | Requested by the brief as a baseline proxy for "this index loop needs only a forward pass" (codebook `R-LINT`, cases L1-L11). Kept out of the engine's rules on purpose: it is a comparison baseline, not a codebook decision. |
| `x_name` | `offset` of an `iter` argument | P1+ | the spelled variable or expression of a non-literal iterator offset (`v.begin() + k` gives `{sign: "+", k: "variable", x_name: "k"}`) | `offset.value` is typed integer in `ir.schema.json`, so the name of a variable offset has no slot. The codebook only needs `k: variable` (`R-ACC-1`, `R-CANON-7`), so this is informative only; a request to widen `offset.value` to a string is **not** made. |

## IR gaps noted but not requested

* **Element types of view-typed locals and of generic-lambda parameters at F** were a front-end gap in
  the first version; they are now supplied from a filtered Clang AST dump (README section 1.1), so no
  IR change is needed.
* **Index write versus read on a subscript outside loops** was missing in the first IR 1 text; the
  IR added `result.use = assignment_target` on 2026-12-06, which the front end now emits, so no
  `x_` field is needed.

## Added with front end 0.3.0 (IR 2, repair round D-023)

IR 2 (ir.md section 16) is emitted as written: `run.ir_version "2"` and `repo_has_c_files`; a `file` fact for every
file examined (with `language`, `analysed`, `reason`, `code_lines_rle`, `line_count`, `size_bytes`, `cpp_only_token`);
`function` facts; `binding.declared_in`/`decl_at`, type `origin`/`module`/`decl_at`/`defines`/`extent`/
`element_is_reference`, `value.from_call`/`sequence_uses`/`searched`, richer `stage.decl` (P1 for same-file callees,
P3/F from the compiler), index `k`/`constant`/`names`/`key`; `context.conditional`; loop `locals`,
`condition_tests_empty`, ivar bound `tokens`, `binding.init.length`; access `through`; result `zero_test`, `guard`;
stage syntax `pattern`; `*` stages with an index argument. The `x_` fields below are informative only (the engine
does not read them; no IR change is requested unless noted).

| Field | Where | Levels | Content | Why |
|---|---|---|---|---|
| `x_code_role`, `x_vendored`, `x_generated` | `file` | P0 | the path and head-comment rules of codebook v2 (R-CTX-ROLE, R-CTX-VENDOR, R-CTX-GEN) as the front end applies them | asked for by the coordinator for the eligibility screen and audits; ir.md 16.4 keeps these decisions in the engine, so they are `x_` copies, never read by the engine |
| `x_language_basis` | `file` | P0 | `extension` or `header_rule` (R-LANG-1/2) | audit of the `.h` decision; the engine decides the language itself |
| `x_compiled`, `x_reached_by_unit` | `file` | P3, F | `{value, lvl}`: the file was reached by a translation unit that parsed without a fatal error (P3: guessed flags; F: the project's compile commands); `x_reached_by_unit`: reached at all | the comparison must know which files are within the level's reach (X-FCOVER); **requested** as an optional IR field `file.compiled` |
| `x_invariant_offset` | index normal form | P1+ | spelled loop-invariant additive terms dropped from a linear index (`points[hs_offset[0] + i]` gives terms `[{i, 1}]` and `x_invariant_offset: ["hs_offset[0]"]`) | F-INDEXNORM; the normal form has no slot for a symbolic start offset. **Requested**: an optional `offset_var` in the index normal form |
| `x_wrap` | index normal form | P1+ | `"size"`: the index is reduced modulo the source's size (`v[(i + 1) % v.size()]`) | F-INDEXNORM (wrap-around access) |
| `x_step`, `x_field` | ivar `updates` entry with `delta: 1` | P1+ | `"link"` and the member name for `p = p->next` (one link along a linked structure) | F-PTRCHASE: a step, not a jump; informative |
| `x_chosen_by_elements` | loop `calls` entry | P1+ | the call (an append) is under a body condition that reads the loop's elements (`if (A[i] == '1') res.push_back('1')`) | F-SINK; the engine decides whether such an append is a sink (C-SINKDERIVED) |
| `x_free_call` | loop `calls` entry | P1+ | a free function receiving a loop source and a loop position (`use_at(v, i)`), with `position` | R-EXCL-8 v2 escape; informative marker (the engine reads `position`) |
| `x_call_index` | loop access with `syntax: call` | P1+ | `T(i, j)` call-syntax element access of a variable (Eigen); `subscripts` holds one normal form per argument and `index` the column-major linearisation | F-CALLIDX |
| `x_decl_path` | value `binding` | P3, F | repository path of the declaration the compiler resolved (`decl_at` has only line/col) | F6; **requested**: `binding.decl_at.path` |
