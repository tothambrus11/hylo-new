# Optional `x_` fields emitted by the C++ front ends (IR requests)

ir.md (IR 1) is extended only by optional fields. These are the `x_` fields the C++ front ends
emit; none of them is read by the engine today. Each is listed with the reason and the level at
which it is emitted.

| Field | Where | Levels | Content | Why |
|---|---|---|---|---|
| `x_loop_convert` | `loop` object (every `for (;;)` loop, outer and nested) | P3, F | `{convertible: bool, check: "modernize-loop-convert", min_confidence: "reasonable", lvl}`: whether `clang-tidy -checks=-*,modernize-loop-convert` (clang-tidy 18.1.3, default `MinConfidence=reasonable`) warns "use range-based for loop instead" at this loop's `for` keyword | Requested by the brief as a baseline proxy for "this index loop needs only a forward pass" (codebook `R-LINT`, cases L1-L11). Kept out of the engine's rules on purpose: it is a comparison baseline, not a codebook decision. |
| `x_name` | `offset` of an `iter` argument | P1+ | the spelled variable or expression of a non-literal iterator offset (`v.begin() + k` gives `{sign: "+", k: "variable", x_name: "k"}`) | `offset.value` is typed integer in `ir.schema.json`, so the name of a variable offset has no slot. The codebook only needs `k: variable` (`R-ACC-1`, `R-CANON-7`), so this is informative only; a request to widen `offset.value` to a string is **not** made. |

## IR gaps noted but not requested

* **Element types of view-typed locals and of generic-lambda parameters at F.** The facts can carry
  them (`types[].element`), but the libclang Python bindings do not expose implicit template
  instantiations, so the front end cannot read `range_value_t` of a `transform_view` or the
  parameter type of `[](auto c)` after instantiation. This is a front-end limitation (missing fact),
  not an IR gap; it costs conformance idioms I32.b, I34.b and I81 at F (see
  `conformance-results.md`).
* **Index write versus read on a subscript outside loops** was missing in the first IR 1 text; the
  IR added `result.use = assignment_target` on 2026-12-06, which the front end now emits, so no
  `x_` field is needed.
