# gaps.md — L2-julia-p1, Julia pilot part 1 (codebook v1)

All 97 tasks were answered (72 labelled, 25 nosite, 0 skipped); no task is missing.
Labels: 244 sites. Validator (`--profile compact`): 0 errors; warnings are COMMIT-FORM
(every task gives commit `unknown` or null, so every label says `"commit": "unknown"`) and
ESCAPE-MODE x2 (loops whose index escapes, see G6).

## Independence statement
Coordinator notice on shared scratch folders: from the start I kept my helpers (a byte-column
finder, a line printer, a label builder that expands Δ notation and checks that each anchor
token is at its column) in my own scratch sub-folder, and later moved them into
`scratchpad/L2-julia-p1/`. I never listed, opened or ran any file I did not write. I saw no
part of another labeller's draft and no analyzer output for any task.

## Format notes
- Schema v1 has an optional `confidence` field; the guide (v0) asks for `conf=` at the start of
  `notes`. I wrote both, with the same value.
- Task T430df7373e12 (solver/solver.jl:76:5) is the same site as one already labelled under
  Ta53e9191704b (sample B). It is answered `labelled` with 0 new labels so that no anchor
  appears twice in labels.jsonl.

## Codebook gaps and conflicts

G1 (conflict, matters most) R-EXIT against R-OP `slice`. R-EXIT: "Access sites (kind access)
always have early_exit: none". The R-OP slice row: "early_exit: count when the upper bound is
variable". Schema §1 lists slice as a positional access, so kind is `access`. I followed the
more specific R-OP row (count). Tasks: Te04566118f25 (src/api.jl:1706:22), T30821c1eccf2
(src/pipeline_integration.jl:71:42).

G2 (conflict, matters most) R-ORDER O2 against O4 and the R-OP eager row for eager `map`.
O2 lists "a dotted broadcast" as positional output (order none). O4 and the R-OP row "any of
the above with form eager: +sequenced if the eager output is the site's result" give
`sequenced` for `map(f, v)`. Yet `f.(v)` and `map(f, v)` compute the same thing. Read literally,
O2 would also cover `collect` (out[i] = a[i]), which O4 lists as sequenced. I followed the
literal lists: broadcasts get none, eager map/comprehension/collect get sequenced. Tasks:
Tccd5ef9c3aa9 (map), every broadcast label (T0a62e7cb5801, Taf524eaf89ee, Td0169151db69,
Te9973ecad033, …).

G3 Comprehension whose body uses the comprehension variable to index or slice a source
(T99cdcd1abf8b, test/test-in_size.jl:24). R-UNIT-3 (body accesses through the induction
variable belong to the loop) is stated only for loops. R-UNIT-4 (closure bodies are separate
sites) is stated for lambdas. Readings I considered: source = r with `length(r)` absorbed, or
source = the range `1:length(r)` with `length(r)` as its own size site. I chose the first
(by analogy with R-EXCL-8). conf=low.

G4 Operations with no id or R-OP row. Each was modelled as below, with conf=low:
- `findall(pred, a)`: eager filter that returns positions (Tbc03b705d572:14).
- `replace(s, pat => r)` on strings: eager replace, with search_subseq requirements on the
  haystack and the pattern (T7717c3eaa74d:54).
- `occursin(regex, s)`: search_subseq on the haystack only (Td0169151db69:64).
- `strip`: drop_while plus a find-last of the final non-space, R-RW-13, so no backward
  capability (Tee9667bdaac1:310/320/326/337).
- `only(v)`: front (Tee… / T8504e3196ab5:202).
- `eachcol`: lazy chunk (Ta53e9191704b:54).
- Index-vector gather `A[p, p]`: product mapped through A (Tbaf22b9d4f4e:160).
- Column extraction `v[:, c]`: slice (T30821c1eccf2:71:42).

G5 `size(A)[k]`: does the `[k]` on the size tuple make a separate access site, and is the
anchor `size` or `[`? I recorded one size site anchored at `size` (Ta53e9191704b:52, 53, 72, 73).

G6 An index passed together with its container to a project function in another file
(`calculateForces!(…, CSs, csId, …)`, `_own!(scol, …, i)`). R-SCOPE says a position passed to
an unknown callee escapes, and R-LOOP-1(d) agrees. I set `escapes: true, passed_unknown` on the
loop, but the consumption vocabulary has no value for a loop whose position escapes, so I kept
`loop` (2 validator warnings). Tasks: Te04566118f25:1736, T0ddfcc25d5ac:17.

G7 Implicit raw view: an array passed to `ccall` as `Ptr{T}` has no spelled operation token.
I anchored on `ccall` (Tdf6080f998e6:368). For an escaping raw view, consumption `position` was
chosen by analogy (T437355e79677:56).

G8 R-LOOP-4 is literal about loop bounds. A bound equal to a dimension the same function
allocated (`zeros(T, m+2, q)` then `for i in 1:q-1`; `falses((n, nsamples))` then
`for i in 1:nsamples`) is not a size query, so I recorded a prefix (`early_exit: count`). J27.
Tasks: T1ccc9bb7ed3c, Ta53e9191704b:76.

G9 Float ranges (`range(...; length)`, `LinRange`, `0:0.1:x`) have no structure class. I used
`integer_range` with low= on the class (T0a62e7cb5801, Tccd5ef9c3aa9, Taf524eaf89ee).

G10 Julia `v[1]`: R-CANON-12 spells only `v[0]`, `v[begin]` and `first(v)`. I wrote `front` when
the source is visibly a 1-based Vector and `index_read` (constant) when its type is unknown.

G11 Generic definitions through element types only (`Vector{V}`, `zeros(T, …)` with T from
method type parameters). By the letter of R-CTX-GENERIC these are generic definitions, so I set
in_generic_definition true without `declared` (T…SymRCM:148, conformal.jl:561, weniger.jl:547).

G12 Eager stage followed by a short-circuiting terminal (`all(y .== yg)`,
`"x" in [f(c) for c in xs]`). The eager stage exhausts the sources, so I recorded
`early_exit: none` and `finite`, although the terminal could stop early (Te9973ecad033,
Td0169151db69:75/78/101).

G13 SIMD `Vec` lane reduction (`vsum(acc.s)`): the codebook is silent on SIMD types, so I
answered nosite (Tb764f7472571).

G14 String concatenation with `*` (`prefix*"rgb"`): I labelled it as concat (R-CANON-10, by
analogy with Swift `a + b`) with text_op false. String interpolation was treated as formatting
(R-EXCL-5) (Tee9667bdaac1).

G15 Macro-function code (unquoted statements in `macro m(ex) … end` that run at expansion) was
recorded with `macro: none`, not `body` (Td8aa50433a8c, T3c0ef90ea49b). Only tokens inside the
quote got `body` (T34d153343a0b).
