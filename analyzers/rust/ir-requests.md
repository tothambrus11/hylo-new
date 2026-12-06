# IR requests from the Rust front ends

**Status (spec v1, ir.md §15; answers in `analyzers/common/codebook-issues.md` F).** Adopted and
now emitted in the adopted spelling: R2 (`receiver_is_iterator` as a `{value, lvl}` box), R15
(`element_ref` box), accumulator `var_type` box, R3 (`decl.trait`), R6 (`result.compound_op`
plus stage `mode: write|readwrite` on assigned subscripts), R8 (`result.from_closure`). R12 is
now encoded as answered: a `while let Some(x) = c.pop()` loop has a cursor of kind `state` over
`c` (the call's name kept in `x_condition_call`). R9 (`match` scrutinee) is not yet re-encoded as
per-arm binding uses (kept as `x_match_scrutinee`). R5: the turbofish target goes to
`result.into` (as answered); R1, R4, R7, R10, R11, R13, R14, R16 stay `x_`; R18 not adopted.
Facts whose level has no box (callee `origin`, `result.element_refs`) still force one
front-end run per level; the wrapper keeps per-level runs.

Original requests:

Facts the Rust front ends can see and emit as optional `x_` fields (ir.md §1: never a
codebook decision), with the reason each is needed. Numbered so that the engine team can
refer to them. None of them is read by the engine today.

| # | Field (where) | Level | What it says | Why the codebook needs it |
|---|---|---|---|---|
| R1 | `x_needless_range_loop: {fires, tool, lvl}` (loop object, `for i in <range>` loops only) | P3/F | whether Clippy's `needless_range_loop` lint fires on this index loop (`--force-warn`, so crate-level `allow` does not hide it); omitted where Clippy did not type-check the file | the brief's baseline proxy for "this index loop needs only a forward pass" (codebook R-LINT L1–L11); lets the pilot compare `R-RW-1` decisions with the lint |
| R2 | `x_receiver_is_iterator_lvl` (stage) | P2/P3/F | the level needed for the stage's `receiver_is_iterator` | `receiver_is_iterator` is a bare boolean in IR 1, so it cannot carry its own `lvl` (ir.md §3 requires facts of a higher level to be objects). At P2 it comes from the table's library returns, at P3/F from the compiler (`Iterator` implemented by the receiver type). Request: allow `{value, lvl}` (like `valuebox`) for `receiver_is_iterator`. Until then a facts file that mixes levels must not be filtered below the level written here; the Rust wrapper therefore runs the front end once per level. |
| R3 | `decl.x_trait` (stage) | P3/F | the trait that declares the resolved method (`std::iter::Iterator`, `std::convert::AsRef`), also for methods implemented in a trait impl | distinguishes `Iterator::map` from `Option::map` and from a user trait's `map` without parsing `qualified`; R-EXCL-2/R-EXCL-7 collisions |
| R4 | `x_receiver_type: {spelled, canonical, lvl}` (stage) | P3/F | the receiver's type before auto-deref/auto-ref (the value type); the adjusted type is in the driver output | method receivers reached through auto-deref (`self.items.iter()` on a `Vec` field calls `<[T]>::iter`): the source structure is the unadjusted type |
| R5 | `x_turbofish` (stage) | P1 | the explicit type arguments as spelled (`collect::<Vec<_>>`, `sum::<i32>`) | `result.into` at P2 for `collect` (materialisation target), element kind of `sum` |
| R6 | `x_compound_op` (result, with `use: assignment_target`) | P1 | the compound operator when the subscript is the target of `+=` etc. | read-modify-write of an element (R-MUT `assign` vs pure write); `assignment_target` alone does not say whether the old value is read |
| R7 | `x_tested_by` (result, with `use: absence_test`) | P1 | which method tests absence (`is_some`, `is_ok`, `is_none`, `is_err`) | audit of R-CANON-1 on Rust, where the test is a method, not an operator |
| R8 | `x_returned_from: "closure"` (result, with `use: returned`) | P1 | the value is the closure's result, not the enclosing function's | `returned` from a lambda flows into the stage that called the closure; it is not an escape of the enclosing function (R-SCOPE) |
| R9 | `x_match_scrutinee` (result, with `use: unknown`) | P1 | the value is the scrutinee of a `match` | IR 1 has no use for `match v.iter().position(..) { Some(i) => …, None => … }`, which is an absence test plus a position use per arm |
| R10 | `x_pattern` (result, with `use: bound`) | P1 | the pattern the value is bound to when it is not a single name (`let (l, r) = s.split_at(m)`, `if let Some(i) = …`) | destructuring binds several values (two halves), which `binding` (one name) cannot express |
| R11 | `x_let: true` (loop effect `assign`) | P1 | the effect is a `let` of a body-local temporary (`let key = a[i];`) | distinguishes temporaries from assignments to variables that outlive the iteration (an accumulator vs a scratch value), relevant to R-IDIOM and R-ORDER-3 |
| R12 | `x_in_condition: true` (loop call) | P1 | the call is in a `while let` condition (`while let Some(x) = stack.pop()`) | the call is the traversal step itself (worklist loops), not a body statement |
| R13 | `x_slice: true` (loop access) | P1 | the access is a range subscript `a[i..j]` | a slice in a loop body visits a range, not one element |
| R14 | `x_in_nested_loop: true` (loop access) | P1 | the access lies textually in a nested loop but uses only this loop's induction variables (`a[i]` in the inner loop of a pair loop) | R-UNIT-3 attribution, audit |
| R15 | `x_element_ref_lvl` (loop call with `element_ref: kept`) | P3/F | `element_ref: kept` was decided from the compiler type of the pushed element (`&T`) | same problem as R2: `element_ref` is a string without its own level |
| R16 | `x_cast: true` (result, with `use: operand`) | P1 | the value is used through an `as` cast (`v.len() as f64`) | a size used as a number in arithmetic (R-UNIT-5, R-RW-4) |
| R17 | `x_receiver_type`-like adjusted type for values | — | not emitted; the driver writes it (`aty`) | would let the engine see `&[T]` for a `Vec<T>` passed where a slice is expected |

Not an `x_` field but a convention I rely on: macro-body sites carry no type facts at any level
(the expansions' types belong to the invocations, like instantiations of a generic definition;
ir.md has no instantiation form for macro expansions). Request R18: an optional
`expansions` list for macro-body sites, analogous to `instantiations`, so that F could report
the concrete types each invocation gives the metavariables.

## Main-study repair (D-023, front end 0.2.0): `x_` fields added

| Id | Field | Level | Meaning | Why IR 2 has no field |
|---|---|---|---|---|
| R19 | `x_offset: "variable"` (index normal form) | P1 | a strided term with a variable coefficient plus a loop-invariant variable offset (`a[(w * i + w - 1) as usize]`, F-INDEXNORM) | §7.4 has no slot for a variable offset; dropping it would claim a known start |
| R20 | `x_named_constant` (range argument) | P1 | the name of the same-file `const` range used as a subscript (`&out[MSG_RANGE]`, F-CONSTRANGE); the bounds carry `k: constant` | audit only |
| R21 | `x_k` (argument of kind `literal`/`variable`) | P1/P2 | index kind of a method argument used as a position (`v.remove(0)`, `v.swap(i, K)`) | §16.3 puts `k` in the index normal form only; arguments of method stages are not `index` arguments |
| R22 | `x_k_basis: "declaration_not_read"` (argument of kind `variable` with `constant: true`) | P1 | a SCREAMING_CASE name not declared in the file: its constness is not visible at P1/P2 | `constant: true` (IR 1) was a guess for these; kept for compatibility, marked |
| R23 | `x_field_write` (result, `use: assignment_target`) | P1 | the assignment writes a field of the element (`array[len]._type = x`, F-FIELDWRITE) | §16.6 `through` is defined for loop accesses and stages with `mode`; this is a free subscript site (the stage also carries `mode: write`) |
| R24 | `x_compiler_reached` (`{value, lvl}`, file) | P3 | whether the driver compiled the file at P3 (at F a file outside the build is `analysed: false, reason: not_in_build`) | §16.4 `not_in_build` is defined for F; P3 keeps the syntax facts of files the driver did not reach |
| R25 | `x_length_tested`, `x_pattern` (result of a `pattern` stage site) | P1 | the slice pattern is a `match` arm (it also tests the length, R-UNIT-11 `Δ{}`) and its spelling | §16.6 gives the stage syntax `pattern` but no field for the length test |
